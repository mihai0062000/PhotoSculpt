"""Cloud editor regression in Chrome. Uses a tiny fixture, never a remote API."""
import base64
import io
import os
from pathlib import Path
import shutil
import unittest

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from pipeline import Job


class Editor(unittest.TestCase):
    def test_mobile_and_desktop(self):
        chrome=os.environ.get('CHROME_BIN') or shutil.which('google-chrome') or shutil.which('chromium')
        if not chrome and not os.getenv('GITHUB_ACTIONS'):
            self.skipTest("Set CHROME_BIN to a Chrome or Chromium executable")
        self.assertTrue(chrome)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=chrome,args=['--no-sandbox'])
            for width in (390,1280):
                with self.subTest(width=width):
                    page=browser.new_page(viewport=dict(width=width,height=900))
                    self.check_page(page)
                    page.close()
            browser.close()

    def check_page(self,page):
        buffer=io.BytesIO()
        Image.new('RGB',(140,120),'grey').save(buffer,'PNG')
        photo=dict(name="synthetic.png",mimeType="image/png",buffer=buffer.getvalue())
        encoded=base64.b64encode(buffer.getvalue()).decode()
        calls=[]
        errors=[]

        def api(route):
            payload=route.request.post_data_json
            j=Job.model_validate(payload)
            calls.append(j)
            headers={'Access-Control-Allow-Origin':'*'}
            if j.action in ('figures','sculpture'):
                route.fulfill(body=b'fixture',content_type='model/stl',headers=headers)
                return
            result=dict(token='test',status='ready',info='fixture',warnings=[],shape=[120,140],
                        full_shape=[120,140],lit=encoded,png=encoded,overlay=encoded)
            if j.action in ('bust_preview','figures_preview','sculpture_preview'):
                result=dict(width=90,depth=45,height=100,
                    vertices=base64.b64encode(np.array([0,0,0,1,0,0,0,0,1],'<f4')).decode(),
                    triangles=base64.b64encode(np.array([0,1,2],'<i4')).decode())
            route.fulfill(json=result,headers=headers)

        page.set_default_timeout(12000)
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.route('https://mock.modal.run/**',api)
        page.goto((Path(__file__).resolve().parents[1]/'frontend/index.html').as_uri())
        page.evaluate("window.RELIEF_API='https://mock.modal.run'")
        page.click('#multiTab')
        page.set_input_files('#file',photo)
        page.wait_for_selector('#canvas')
        for i in range(2):
            box=page.locator('#canvas').bounding_box()
            page.locator('#canvas').click(position=dict(x=box['width']*(.3+.4*i),y=box['height']*.5))
            with page.expect_file_chooser() as picker:
                page.locator('.subject .primary').nth(i).click()
            picker.value.set_files(photo)
            page.locator('.refPhoto').nth(i).wait_for()
        page.click('#run')
        page.click('#changes')
        page.wait_for_selector('#legend')
        page.click('#photoModel')
        page.wait_for_selector('#saveBust:enabled')
        self.assertFalse(page.is_visible('#bustHeight'))
        self.assertEqual(calls[-1].action,'sculpture_preview')
        self.assertEqual(calls[-1].anatomy,.8)
        page.locator('#anatomy').press('Home')
        page.wait_for_selector('#saveBust:enabled')
        self.assertEqual(calls[-1].anatomy,0)
        page.click('#anatomyReset')
        page.wait_for_selector('#saveBust:enabled')
        self.assertEqual(calls[-1].anatomy,.8)
        self.assertTrue(calls[-1].contour_fit)
        self.assertFalse(calls[-1].solid_heads)
        page.check("#solidHeads")
        page.wait_for_selector("#saveBust:enabled")
        self.assertTrue(calls[-1].solid_heads)
        page.uncheck("#solidHeads")
        page.wait_for_selector("#saveBust:enabled")
        page.uncheck('#contourFit')
        page.wait_for_selector('#saveBust:enabled')
        self.assertFalse(calls[-1].contour_fit)
        page.check('#contourFit')
        page.wait_for_selector('#saveBust:enabled')
        self.assertTrue(calls[-1].shadow_guard)
        count=len(calls)
        for light in ['left','right','front','studio']:
            page.select_option('#inspectionLight',light)
        self.assertEqual(len(calls),count)
        page.uncheck('#shadowGuard')
        page.wait_for_selector('#saveBust:enabled')
        self.assertFalse(calls[-1].shadow_guard)
        self.assertEqual(calls[-1].definition,.7)
        page.locator('#definition').press('Home')
        page.wait_for_selector('#saveBust:enabled')
        self.assertEqual(calls[-1].definition,0)
        page.click('#definitionReset')
        page.wait_for_selector('#saveBust:enabled')
        page.click('#handsPanel summary')
        page.click('#handCanvas')
        page.wait_for_selector('#saveBust:enabled')
        self.assertEqual(len(calls[-1].hand_marks),1)
        self.assertTrue(calls[-1].rgb)
        page.click('#undoHand')
        page.wait_for_selector('#saveBust:enabled')
        self.assertEqual(calls[-1].hand_marks,[])
        page.click('#handsPanel summary')
        page.locator('#rearScale').press('ArrowLeft')
        page.wait_for_selector('#saveBust:enabled')
        with page.expect_download() as downloaded:
            page.click('#saveBust')
        self.assertEqual(downloaded.value.suggested_filename,'PhotoSculpt-sculpture.stl')
        self.assertEqual(calls[-1].rear_scale,.99)
        page.click('#closeBust')
        page.click('#figures')
        page.wait_for_selector('#saveBust:enabled')
        page.select_option('#figurePose','torso')
        page.select_option('#figureArm','right')
        with page.expect_download() as downloaded:
            page.click('#saveBust')
        self.assertEqual(downloaded.value.suggested_filename,'PhotoSculpt-torso-160mm.stl')
        self.assertEqual(calls[-1].figure_arm,'right')
        page.click('#closeBust')
        page.click('#bust')
        page.wait_for_selector('#saveBust:enabled')
        self.assertEqual(calls[-1].action,'bust_preview')
        self.assertEqual(page.input_value('#bustHeight'),'110')
        page.click('#closeBust')
        page.click('#singleTab')
        self.assertEqual(page.input_value('#relief'),'6')
        self.assertFalse(page.is_visible('#figures'))
        self.assertFalse(errors,errors)
        self.assertEqual(len(calls[0].subjects),2)
        self.assertFalse(any(j.subjects or j.image for j in calls[1:]))
